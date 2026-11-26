import { db } from "../config/firebase";
import { COLLECTIONS } from "../constants";
import { GroupExpense, Trip } from "../types";
import { AppError } from "../utils/errors";
import { logger } from "../utils/logger";

export async function createGroupExpense(params: {
  callerUid: string;
  tripId: string;
  title: string;
  amount: number;
  currency: string;
  splitBetween: Array<{
    userId: string;
    shareAmount: number;
  }>;
}): Promise<GroupExpense> {
  const tripRef = db.collection(COLLECTIONS.TRIPS).doc(params.tripId);
  const tripDoc = await tripRef.get();

  if (!tripDoc.exists) {
    throw new AppError("not-found", "Trip not found.");
  }

  const trip = tripDoc.data() as Trip;

  // Verify caller is an authorized participant
  if (!trip.participants.includes(params.callerUid)) {
    throw new AppError("permission-denied", "Only confirmed trip participants can log group expenses.");
  }

  // Verify that all users in the split are valid participants of this trip
  for (const split of params.splitBetween) {
    if (!trip.participants.includes(split.userId)) {
      throw new AppError(
        "invalid-argument",
        `User ${split.userId} in split list is not a participant in this trip.`
      );
    }
  }

  // Validate split sum matches total amount within floating point rounding threshold ($0.01)
  const sumShares = params.splitBetween.reduce((acc, curr) => acc + curr.shareAmount, 0);
  if (Math.abs(sumShares - params.amount) > 0.01) {
    throw new AppError(
      "invalid-argument",
      `Sum of split shares (${sumShares.toFixed(2)}) does not equal total amount (${params.amount.toFixed(2)}).`
    );
  }

  const expenseRef = db.collection(COLLECTIONS.GROUP_EXPENSES).doc();
  const expense: GroupExpense = {
    id: expenseRef.id,
    tripId: params.tripId,
    paidByUserId: params.callerUid,
    title: params.title,
    amount: params.amount,
    currency: params.currency || "USD",
    splitBetween: params.splitBetween,
    createdAt: Date.now(),
  };

  await expenseRef.set(expense);
  logger.info("Group expense recorded", { expenseId: expense.id, tripId: params.tripId, amount: params.amount });
  return expense;
}

